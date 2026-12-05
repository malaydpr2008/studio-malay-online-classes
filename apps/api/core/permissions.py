"""Who may do what (docs/13-api.md §6; contracts/api.md §2).

Letters: r read, c create, u update, d soft delete, p purge, x special actions.
`None` = the role acts as a non-member for that resource (404). A missing letter = 403.
"""

from typing import TYPE_CHECKING, Final

from django.core.exceptions import ImproperlyConfigured
from rest_framework.exceptions import MethodNotAllowed, NotFound
from rest_framework.permissions import BasePermission

from core.errors import MFASetupRequired

# DRF imports this module while it loads rest_framework.views, so these imports are type-only.
if TYPE_CHECKING:
    from rest_framework.request import Request
    from rest_framework.views import APIView

ROLES: Final = ("owner", "editor", "illustrator", "reader")
LETTERS: Final = "rcudpx"

ROLE_RULES: Final[dict[str, dict[str, str | None]]] = {
    "projects.project": {"owner": "rudp", "editor": "r", "illustrator": "r", "reader": "r"},
    "projects.member": {"owner": "rcud", "editor": "r", "illustrator": "r", "reader": "r"},
    "manuscript.structure": {
        "owner": "rcudp",
        "editor": "rcud",
        "illustrator": "r",
        "reader": "r",
    },
    "manuscript.content": {"owner": "rcux", "editor": "rcux", "illustrator": "r", "reader": "r"},
    "world.entity": {"owner": "rcudp", "editor": "rcud", "illustrator": "r", "reader": "r"},
    "world.look_reference": {"owner": "ru", "editor": "ru", "illustrator": "ru", "reader": "r"},
    "media.asset": {"owner": "rcudp", "editor": "rcud", "illustrator": "rcud", "reader": "r"},
    "world.map": {"owner": "rcudp", "editor": "rcud", "illustrator": "rcud", "reader": "r"},
    "timeline.event": {"owner": "rcudp", "editor": "rcud", "illustrator": "r", "reader": "r"},
    "timeline.continuity": {"owner": "rx", "editor": "rx", "illustrator": "r", "reader": "r"},
    "knowledge.item": {"owner": "rcudp", "editor": "rcud", "illustrator": "r", "reader": "r"},
    # spoilers: readers get 404 on secrets
    "knowledge.secret": {"owner": "rcudp", "editor": "rcud", "illustrator": "r", "reader": None},
    "portability.export": {"owner": "x", "editor": "x", "illustrator": "x", "reader": ""},
    "portability.folder_export": {"owner": "x", "editor": "x", "illustrator": "", "reader": ""},
    "portability.import": {"owner": "x", "editor": "x", "illustrator": "", "reader": ""},
    "comics.comic": {"owner": "rcudp", "editor": "rcud", "illustrator": "rcud", "reader": "r"},
    "core.trash": {"owner": "r", "editor": "r", "illustrator": "r", "reader": ""},
    # illustrator/reader may also cancel their own jobs (checked by the job view, Slice 001 US6)
    "core.job": {"owner": "rx", "editor": "rx", "illustrator": "r", "reader": "r"},
}

ACTION_LETTERS: Final[dict[str, str]] = {
    "list": "r",
    "retrieve": "r",
    "metadata": "r",
    "create": "c",
    "update": "u",
    "partial_update": "u",
    "destroy": "d",
}


def role_hides(role: str, resource: str) -> bool:
    """True when this role must not learn the resource exists (answer 404)."""
    return ROLE_RULES[resource][role] is None


def role_allows(role: str, resource: str, letter: str) -> bool:
    if letter not in LETTERS or len(letter) != 1:
        raise ValueError(f"unknown permission letter {letter!r}")
    letters = ROLE_RULES[resource][role]
    return letters is not None and letter in letters


def action_letter(view: "APIView") -> str:
    """The letter an action needs: standard actions by name, named actions declare
    `@action(..., permission_letter="u")`.

    A method the route does not map (DRF leaves `view.action` as None, and permissions run
    before DRF's own 405) → 405 `method_not_allowed`, never a 500."""
    action = getattr(view, "action", None)
    if action is None:
        request = getattr(view, "request", None)
        raise MethodNotAllowed(getattr(request, "method", "") or "")
    declared = getattr(view, "permission_letter", None)
    if declared:
        return str(declared)
    if action in ACTION_LETTERS:
        return ACTION_LETTERS[action]
    raise ImproperlyConfigured(
        f"{type(view).__name__}.{action}: declare permission_letter on the action"
    )


class SignedInWithMFA(BasePermission):
    """Default permission: signed in **and** has a TOTP authenticator (spec FR-003, research R5).

    Anonymous → 401 (`BrowserSessionAuthentication` sends the auth header); signed in without
    TOTP → 403 `mfa_setup_required`.
    """

    def has_permission(self, request: "Request", view: "APIView") -> bool:
        user = request.user
        if not (user and user.is_authenticated):
            return False
        from allauth.mfa.models import Authenticator
        from allauth.mfa.utils import is_mfa_enabled

        if not is_mfa_enabled(user, [Authenticator.Type.TOTP]):
            raise MFASetupRequired()
        return True


class ProjectRolePermission(BasePermission):
    """Checks `ROLE_RULES[view.permission_resource][view.project_role]` for the action's letter.

    The view (`core.views.ProjectScopedViewSet`) loads the project and the caller's role first;
    non-members never get here (404).
    """

    def has_permission(self, request: "Request", view: "APIView") -> bool:
        resource = getattr(view, "permission_resource", None)
        if resource not in ROLE_RULES:
            raise ImproperlyConfigured(f"{type(view).__name__}: unknown permission_resource")
        role = view.get_project_role()  # type: ignore[attr-defined]
        if role_hides(role, resource):
            raise NotFound()
        return role_allows(role, resource, action_letter(view))
