"""Role table and default permission (docs/13-api.md §6; contracts/api.md §2; research R5)."""

import json
from typing import Any

import pytest
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from core.permissions import LETTERS, ROLE_RULES, ROLES, role_allows, role_hides

# contracts/api.md §2, typed in again on purpose: the code must match the contract.
CONTRACT = """
projects.project          rudp   r     r     r
projects.member           rcud   r     r     r
manuscript.structure      rcudp  rcud  r     r
manuscript.content        rcux   rcux  r     r
world.entity              rcudp  rcud  r     r
world.look_reference      ru     ru    ru    r
media.asset               rcudp  rcud  rcud  r
world.map                 rcudp  rcud  rcud  r
timeline.event            rcudp  rcud  r     r
timeline.continuity       rx     rx    r     r
knowledge.item            rcudp  rcud  r     r
knowledge.secret          rcudp  rcud  r     None
portability.export        x      x     x     -
portability.folder_export x      x     -     -
portability.import        x      x     -     -
comics.comic              rcudp  rcud  rcud  r
core.trash                r      r     r     -
core.job                  rx     rx    r     r
"""


def contract() -> dict[str, dict[str, str | None]]:
    table: dict[str, dict[str, str | None]] = {}
    for line in CONTRACT.strip().splitlines():
        key, *cells = line.split()
        values = [None if c == "None" else ("" if c == "-" else c) for c in cells]
        table[key] = dict(zip(ROLES, values, strict=True))
    return table


CASES = [
    (resource, role, letter) for resource in contract() for role in ROLES for letter in LETTERS
]


def test_role_rules_cover_exactly_the_contract_rows():
    assert contract() == ROLE_RULES


@pytest.mark.parametrize(("resource", "role", "letter"), CASES)
def test_role_allows_matches_the_contract(resource, role, letter):
    cell = contract()[resource][role]
    assert role_allows(role, resource, letter) is (cell is not None and letter in cell)


@pytest.mark.parametrize(("resource", "role"), [(r, role) for r in contract() for role in ROLES])
def test_none_means_act_as_non_member(resource, role):
    assert role_hides(role, resource) is (contract()[resource][role] is None)


def test_unknown_letter_is_a_programming_error():
    with pytest.raises(ValueError):
        role_allows("owner", "projects.project", "z")


# ── SignedInWithMFA (default permission) ──────────────────────────────────────────────────


class Plain(APIView):
    def get(self, request):
        return Response({"open": True})


def get_as(user=None):
    request = APIRequestFactory().get("/x/")
    if user is not None:
        force_authenticate(request, user=user)
    response = Plain.as_view()(request)
    response.render()
    result: Any = response
    result.json = lambda: json.loads(response.content)
    return result


@pytest.mark.django_db
def test_default_permission_anonymous_gets_401():
    response = get_as()
    assert response.status_code == 401
    assert response.json()["code"] == "not_authenticated"


@pytest.mark.django_db
def test_default_permission_without_totp_is_mfa_setup_required(user_factory):
    response = get_as(user_factory())
    assert response.status_code == 403
    assert response.json()["type"] == "permission_denied"
    assert response.json()["code"] == "mfa_setup_required"


@pytest.mark.django_db
def test_default_permission_with_totp_passes(mfa_user):
    assert get_as(mfa_user).status_code == 200


@pytest.mark.django_db
def test_recovery_codes_alone_are_not_enough(user_factory):
    from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes

    user = user_factory()
    RecoveryCodes.activate(user)
    assert get_as(user).json()["code"] == "mfa_setup_required"
